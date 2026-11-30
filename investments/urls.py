from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('services/', views.services_view, name='services'),
    path('auth/', views.auth_view, name='auth'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),

    # Profile Update
    path('profile/update/', views.update_profile_view, name='update_profile'),

    # Portfolio CRUD
    path('portfolios/create/', views.create_portfolio_view, name='create_portfolio'),
    path('portfolios/<int:portfolio_id>/edit/', views.edit_portfolio_view, name='edit_portfolio'),
    path('portfolios/<int:portfolio_id>/delete/', views.delete_portfolio_view, name='delete_portfolio'),

    # Admin-Only Service Management & User Governance
    path('services/create/', views.create_service_view, name='create_service'),
    path('services/<int:service_id>/delete/', views.delete_service_view, name='delete_service'),
    path('users/<int:user_id>/toggle/', views.toggle_user_status_view, name='toggle_user_status'),

    # File Upload / Download / Delete with RBAC Visibility
    path('documents/upload/', views.upload_document_view, name='upload_document'),
    path('documents/<int:document_id>/download/', views.download_document_view, name='download_document'),
    path('documents/<int:document_id>/delete/', views.delete_document_view, name='delete_document'),

    # AJAX / Fetch API Endpoints
    path('api/services/filter/', views.api_filter_services, name='api_filter_services'),
    path('api/documents/<int:document_id>/verify/', views.api_verify_document, name='api_verify_document'),

    path("admin-panel/funds/<int:service_id>/update/", views.admin_update_fund, name="admin_update_fund"),
    path("admin-panel/users/<int:user_id>/contact/", views.admin_update_user_contact, name="admin_update_user_contact"),
    path('portfolios/<int:portfolio_id>/status/',views.update_customer_portfolio_status_view,
    name='update_customer_portfolio_status',),
    path(
        "admin-panel/users/<int:user_id>/delete/",
        views.admin_delete_user_view,
        name="admin_delete_user",
    ),
]
